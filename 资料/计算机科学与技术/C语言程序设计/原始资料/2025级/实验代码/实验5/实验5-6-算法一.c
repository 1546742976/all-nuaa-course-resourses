#include <stdio.h>

void printTriangle(int n);

void printTriangle(int n){
	int i=1,t=1;
	for(i=1;i<=n;i++){
		for(t=1;t<=(i-1);t++){
			printf(" ");
		}
		for(t=1;t<=(n-i+1);t++){
			printf("*");
		}
		printf("\n");
	}
}

int main()
{
	int n;
	printf("请输入一个正整数n\n");
	scanf("%d",&n);
	printTriangle(n);
	return 0;
}
