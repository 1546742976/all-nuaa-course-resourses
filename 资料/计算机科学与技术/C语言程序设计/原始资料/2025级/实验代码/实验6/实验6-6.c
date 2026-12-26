#include <stdio.h>
#define M 5
#define N 4

int sumBorder(int a[][M]);

int sumBorder(int a[][M]){
	int sum=0;
	int i,j;
	for(i=0;i<N;i++){
		for(j=0;j<M;j++){
			if(i==0 || i==N-1){
				sum+=a[i][j];
			}else{
				if(j==0 || j==M-1){
					sum+=a[i][j];
				}
			}
		}
	}
	return sum;
}

int main(){
	int a[N][M]={
		{3,6,4,6,1},
		{8,3,1,3,2},
		{4,7,1,2,7},
		{2,9,5,3,3},
	};
	int x;
	x=sumBorder(a);
	int i,j;
		for(i=0;i<N;i++){
			for(j=0;j<M;j++){
				if(j%M==0){
					printf("\n");
				}
				printf("%d\t",a[i][j]);
			}
		}
	printf("\nsum=%d",x); 
	return 0;
}
