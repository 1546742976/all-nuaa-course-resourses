#include <stdio.h>
#define N 4

void fsum(int a[N][N], int i, int j, int b[2]);

void fsum(int a[N][N], int i, int j, int b[2]){
	int x,y;
	for(x=0;x<N;x++){
		b[1]+=a[x][j];
	}
	for(y=0;y<N;y++){
		b[0]+=a[i][y];		
	}
}

int main(){
	int a[N][N]={
		{3,6,4,6},
		{8,3,1,3},
		{4,7,1,2},
		{2,9,5,3},
	};
	int b[2]={0,0};
	int i,j;
	printf("Please input two numbers:i,j(i,j<N)\n");
	scanf("%d%d",&i,&j);
	fsum(a,i,j,b);
	printf("行和：%d\n列和：%d",b[0],b[1]);
	return 0;
}
