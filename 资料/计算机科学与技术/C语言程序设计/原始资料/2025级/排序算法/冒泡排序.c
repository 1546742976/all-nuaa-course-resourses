#include<stdio.h>
#define N 6

void bubble_sort(int a[]);

void bubble_sort(int a[]){
	int i=0,j,t;
	for(i=0;i<N-1;i++){
		for(j=0;j<N-1-i;j++){
			if(a[j]>a[j+1]){
				t=a[j];
				a[j]=a[j+1];
				a[j+1]=t;
			}
		} 
	}
}

int main()
{
	int i=0;
	int a[N];
	printf("Please input six number\n");
	for(i=0;i<N;i++){
		scanf("%d",&a[i]);
	}
	bubble_sort(a);
	for(i=0;i<N;i++){
		printf("%d\t",a[i]);
	}
	return 0;
}
